"""PDF report: the measurement, what produced it, and what it may be read as.

Uses reportlab (pure-Python, no system dependencies) so the app stays
Docker-free and installable via pip alone.

WHAT THIS DOCUMENT HAS TO DO
----------------------------
A printed report outlives the session that produced it. Someone will read
this with no access to the screen it came from, possibly months later, so
every fact needed to judge it has to be on the page: which volume, which
model and version, whether that model had ever seen this volume, when the
report was made, and under which decision rule. None of that can be left to
be inferred from context that will not travel with the paper.

LAYOUT RULES, AND WHY THEY ARE RULES
------------------------------------
Columns are positioned from measured text widths, never from guessed
offsets. The previous version drew a bold label at one inch and its sentence
at another, and the label -- "USED FOR MODEL SELECTION:" -- was wider than
the gap, so the two printed on top of each other and neither could be read.
A report whose text collides is not one anybody will trust with a number, so
`_label_value` measures and `_column_table` lays out from a stated grid.

THE WORDING OF THE FINDING IS NOT A PRESENTATION CHOICE
-------------------------------------------------------
It mirrors `training.assessment.describe()`, including the split between
calibrated and placeholder wording, and the three renderers -- that module,
the browser view and this file -- are kept in step deliberately. Screening
language belongs to the frozen calibrated rule alone. Against a placeholder
threshold the finding is stated as a measurement and the condition is named
only in order to say it is not being inferred.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from training.assessment import display_units
from training.labels import RETOUCH_COLORS as _COMPARTMENT_COLORS
from training.labels import RETOUCH_LONG_NAMES as _LONG_NAMES

# A4 rather than Letter: the faculty this work is submitted to uses A4, and a
# report that prints with different margins from the thesis it accompanies
# looks like it came from somewhere else.
PAGE = A4
MARGIN = 0.75 * inch
INK = (0.10, 0.10, 0.10)
MUTED = (0.35, 0.37, 0.40)
RULE = (0.78, 0.80, 0.83)
ALERT = (0.56, 0.18, 0.16)
GOOD = (0.18, 0.42, 0.31)
WARN = (0.60, 0.40, 0.05)


def _wrap(text: str, font: str, size: float, max_width: float) -> list:
    """Word wrap against the real width of the glyphs, not a character count.

    The old version counted characters, which is only correct in a monospaced
    font. In Helvetica an "i" and a "W" differ by a factor of four, so a line
    budgeted at 118 characters could overrun the page or stop well short of
    the margin depending on what was in it.
    """
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if pdfmetrics.stringWidth(candidate, font, size) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class Report:
    """A page with a cursor, so nothing has to guess where the last thing ended."""

    def __init__(self, path: Path):
        self.c = canvas.Canvas(str(path), pagesize=PAGE)
        self.width, self.height = PAGE
        self.x = MARGIN
        self.right = self.width - MARGIN
        self.content_width = self.right - MARGIN
        self.y = self.height - MARGIN

    # -- primitives --------------------------------------------------------
    def text(self, value, font="Helvetica", size=9, colour=INK, x=None, dy=0.0):
        self.c.setFillColorRGB(*colour)
        self.c.setFont(font, size)
        self.c.drawString(self.x if x is None else x, self.y, value)
        self.c.setFillColorRGB(*INK)
        if dy:
            self.y -= dy

    def paragraph(self, value, font="Helvetica", size=8, colour=MUTED, leading=0.135):
        if not value:
            return
        for line in _wrap(value, font, size, self.content_width):
            self.text(line, font, size, colour)
            self.y -= leading * inch

    def rule(self, gap=0.10):
        self.y -= gap * inch
        self.c.setStrokeColorRGB(*RULE)
        self.c.setLineWidth(0.6)
        self.c.line(self.x, self.y, self.right, self.y)
        self.y -= gap * inch

    def heading(self, value):
        self.y -= 0.06 * inch
        self.text(value, "Helvetica-Bold", 10.5, INK, dy=0.21 * inch)

    def label_value(self, label, value, gutter=0.12 * inch, size=9):
        """A label and its value, the value placed after the label's real width."""
        self.text(label, "Helvetica-Bold", size, MUTED)
        offset = pdfmetrics.stringWidth(label, "Helvetica-Bold", size) + gutter
        self.text(str(value), "Helvetica", size, INK, x=self.x + offset)
        self.y -= 0.175 * inch


    def foot_line(self, left: str, right: str, size=7.5, gutter=0.25 * inch):
        """Two strings on one baseline, with the overlap made impossible.

        The version this replaced drew a sentence from the left margin and an
        identifier from the right and trusted them not to meet. They met, and
        the end of the sentence printed through the identifier -- the same
        fault, in the same file, as the label that printed through its own
        detail line. Trusting a measurement is the fix; asserting it is what
        stops the fix being undone by a longer sentence later.
        """
        y = MARGIN + 0.10 * inch
        self.c.setStrokeColorRGB(*RULE)
        self.c.setLineWidth(0.6)
        self.c.line(MARGIN, MARGIN + 0.26 * inch, self.width - MARGIN,
                    MARGIN + 0.26 * inch)

        right_width = pdfmetrics.stringWidth(right, "Helvetica", size)
        room = self.content_width - right_width - gutter
        lines = _wrap(left, "Helvetica", size, room)
        if len(lines) > 1:
            raise ValueError(
                f"footer text needs {len(lines)} lines in the {room / inch:.2f} in "
                f"left of it; shorten it or raise the page margin")

        self.c.setFillColorRGB(*MUTED)
        self.c.setFont("Helvetica", size)
        self.c.drawString(MARGIN, y, lines[0] if lines else "")
        self.c.drawRightString(self.width - MARGIN, y, right)
        self.c.setFillColorRGB(*INK)


def _report_id(summary: dict, stamp: datetime) -> str:
    """A short, stable identifier so a printed page can be referred to.

    Derived from what the report is of rather than from a counter, so the
    same volume scored by the same checkpoint at the same moment always
    yields the same id, and two different reports cannot collide silently.
    """
    seed = "|".join(str(summary.get(k, "")) for k in
                    ("volume_name", "model_name", "version")) + stamp.isoformat()
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10].upper()


def generate_pdf_report(image_path: Path, overlay_path: Path, summary: dict,
                        output_path: Path) -> Path:
    """Compose the one-page report."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc)
    report_id = _report_id(summary, stamp)
    assessment = summary.get("assessment") or {}
    calibrated = assessment.get("calibrated", False)

    r = Report(output_path)

    # --- masthead ---------------------------------------------------------
    r.text("OCT Segmentation Report", "Helvetica-Bold", 15)
    ident = f"Report {report_id}"
    r.c.setFont("Helvetica", 8)
    r.c.setFillColorRGB(*MUTED)
    r.c.drawRightString(r.right, r.y + 0.02 * inch, ident)
    r.c.drawRightString(r.right, r.y - 0.14 * inch,
                        stamp.strftime("%Y-%m-%d %H:%M UTC"))
    r.c.setFillColorRGB(*INK)
    r.y -= 0.30 * inch
    r.rule()

    # --- the banner, if the rule in force is a placeholder ----------------
    # While the decision threshold is uncalibrated the report is a wiring
    # demonstration and has to say so at the top, in the weight of the title.
    # A caveat in 7pt at the foot of the page is not something a reader
    # carries away with the document.
    if not calibrated:
        r.y -= 0.04 * inch
        r.c.setStrokeColorRGB(*ALERT)
        r.c.setLineWidth(1)
        r.c.rect(r.x, r.y - 0.08 * inch, r.content_width, 0.30 * inch,
                 fill=0, stroke=1)
        r.text("DEMONSTRATION ONLY — uncalibrated threshold, not a clinical result",
               "Helvetica-Bold", 10, ALERT, x=r.x + 0.10 * inch)
        r.y -= 0.42 * inch

    # --- what this is a report of ----------------------------------------
    r.heading("Examination")
    r.label_value("Volume", summary.get("volume_name", "n/a"))
    r.label_value("Model", f"{summary.get('model_name', 'n/a')}  "
                           f"({summary.get('version', 'n/a')})")
    r.label_value("Configuration", f"{summary.get('compute_mode', 'n/a')} / "
                                   f"{summary.get('encoder_name', 'n/a')}")

    # Whether the model was ever trained on this volume. A segmentation shown
    # on a memorised volume looks better than the model is and no reader can
    # tell by eye, so it is stated rather than left to be inferred.
    exposure = summary.get("training_exposure")
    if exposure:
        status = exposure.get("status")
        tint = {"train": ALERT, "validation": WARN, "unseen": GOOD}.get(status, MUTED)
        label = {"train": "Seen in training",
                 "validation": "Used for model selection",
                 "unseen": "Not seen by this model",
                 "unknown": "Training exposure unknown"}.get(
                     status, "Training exposure unknown")
        r.text("Training exposure", "Helvetica-Bold", 9, MUTED)
        offset = pdfmetrics.stringWidth("Training exposure", "Helvetica-Bold", 9) + 0.12 * inch
        r.text(label, "Helvetica-Bold", 9, tint, x=r.x + offset)
        r.y -= 0.16 * inch
        r.paragraph(exposure.get("detail", ""), size=8)

    r.rule()

    # --- the finding ------------------------------------------------------
    if assessment:
        compartment = assessment["primary_compartment"]
        condition = assessment["condition"]
        if calibrated:
            wording = {
                "positive": f"{compartment} present, consistent with {condition}",
                "borderline": (f"Borderline {compartment} — {condition} screen "
                               f"inconclusive, review recommended"),
                "negative": (f"No significant {compartment} detected — {condition} "
                             f"screen negative"),
            }
        else:
            suffix = f" — measurement only, no {condition} finding inferred"
            wording = {
                "positive": f"Segmented {compartment} above the placeholder threshold{suffix}",
                "borderline": (f"Segmented {compartment} within the placeholder "
                               f"borderline band{suffix}"),
                "negative": f"Segmented {compartment} below the placeholder threshold{suffix}",
            }
        finding = assessment["finding"]

        r.heading("Finding")
        # The finding is set in ink, not in the colour of its direction. A
        # measurement printed in red reads as an alarm, and on a placeholder
        # threshold there is nothing to be alarmed about -- the same mistake
        # the result tiles carried in the browser view, where a permanently
        # red number sat above a panel saying no finding was inferred.
        for line in _wrap(wording.get(finding, finding), "Helvetica-Bold", 11,
                          r.content_width):
            r.text(line, "Helvetica-Bold", 11, INK)
            r.y -= 0.185 * inch
        r.paragraph(display_units(assessment.get("rationale", "")), size=8.5)

        # Which decision rule was in force, and -- in the ordinary case --
        # why the calibrated one was not. "No rule has been calibrated" and
        # "a rule exists and this system will not act on it" are different
        # statements, and the second is the one that holds here.
        rule = summary.get("calibration_rule") or {}
        if not calibrated:
            r.y -= 0.02 * inch
            r.text("Decision rule", "Helvetica-Bold", 8, MUTED)
            r.y -= 0.14 * inch
            r.paragraph(rule.get("reason") or
                        "The threshold above is a placeholder, not a "
                        "calibrated decision rule.",
                        font="Helvetica", size=8, colour=ALERT, leading=0.125)
        elif rule.get("reason"):
            r.y -= 0.02 * inch
            r.paragraph(rule["reason"], size=8)
        r.rule()

    # --- measurements -----------------------------------------------------
    r.heading("Measurements")
    value_x = r.x + 2.6 * inch
    for label, value in (
        ("Slices in volume", summary.get("num_slices")),
        ("Slices with fluid detected", summary.get("lesion_slice_count")),
        ("Total fluid volume", f"{summary.get('total_lesion_volume_px')} px³"),
        ("Mean fluid area per slice", f"{summary.get('mean_lesion_area_px')} px²"),
        ("Largest single-slice area", f"{summary.get('max_lesion_area_px')} px²"),
    ):
        r.text(label, "Helvetica", 9, MUTED)
        r.text(str(value), "Helvetica", 9, INK, x=value_x)
        r.y -= 0.175 * inch

    # Units, once, where they can be read -- rather than a bare "(px)" in one
    # row and "px3" in a sentence elsewhere, which is the same number wearing
    # two different labels on one page.
    r.y -= 0.02 * inch
    r.paragraph("Pixel units. Physical voxel spacing is not recorded for this "
                "volume, so these figures are comparable only with scans of "
                "the same in-plane geometry and are not physical volumes.",
                size=7.5)

    # --- per compartment --------------------------------------------------
    class_stats = summary.get("class_stats") or {}
    if class_stats:
        r.rule()
        r.heading("By compartment")
        grid = [(r.x + 0.16 * inch, "Compartment"), (r.x + 2.3 * inch, "Volume (px³)"),
                (r.x + 3.5 * inch, "Slices"), (r.x + 4.3 * inch, "Mean area"),
                (r.x + 5.4 * inch, "Max area")]
        for x_pos, text in grid:
            r.text(text, "Helvetica-Bold", 8.5, MUTED, x=x_pos)
        r.y -= 0.17 * inch

        for name, stats in class_stats.items():
            swatch = _COMPARTMENT_COLORS.get(name)
            if swatch:
                r.c.setFillColorRGB(*[v / 255.0 for v in swatch])
                r.c.rect(r.x, r.y, 0.085 * inch, 0.085 * inch, fill=1, stroke=0)
                r.c.setFillColorRGB(*INK)
            values = [_LONG_NAMES.get(name, name),
                      str(stats.get("total_volume_px", 0)),
                      str(stats.get("slice_count", 0)),
                      str(stats.get("mean_area_px", 0)),
                      str(stats.get("max_area_px", 0))]
            for (x_pos, _), value in zip(grid, values):
                r.text(value, "Helvetica", 9, INK, x=x_pos)
            r.y -= 0.19 * inch

    # --- the images -------------------------------------------------------
    r.rule()
    r.heading("Representative slice")
    img_w = (r.content_width - 0.3 * inch) / 2
    img_h = min(img_w, r.y - MARGIN - 0.55 * inch)
    top = r.y
    for x_pos, path, caption in (
        (r.x, image_path, "Original"),
        (r.x + img_w + 0.3 * inch, overlay_path, "Predicted fluid overlay"),
    ):
        if Path(path).exists():
            r.c.drawImage(str(path), x_pos, top - img_h, width=img_w, height=img_h,
                          preserveAspectRatio=True, anchor="n")
            r.c.setFillColorRGB(*MUTED)
            r.c.setFont("Helvetica", 8)
            r.c.drawCentredString(x_pos + img_w / 2, top - img_h - 0.16 * inch, caption)
            r.c.setFillColorRGB(*INK)

    # --- footer -----------------------------------------------------------
    # One closing statement, not four. The banner at the top already carries
    # the uncalibrated warning; repeating it here and twice more in between
    # spends the reader's attention on the caveat they have already read and
    # leaves none for the one that matters.
    r.foot_line(
        "Research and demonstration software — a thresholded measurement of "
        "segmented fluid, not a diagnosis.",
        f"{report_id}  ·  page 1 of 1")

    r.c.showPage()
    r.c.save()
    return output_path
