"""Volume-level clinical assessment derived from segmentation output.

WHAT THIS IS
------------
A transparent decision rule applied *on top of* the fluid segmentation. It
converts per-compartment fluid measurements into a volume-level finding
(no significant fluid / borderline / fluid consistent with DME) while
carrying the measurements that produced it.

WHAT THIS IS NOT
----------------
It is not a trained diagnostic classifier, and it is not a diagnosis. There
is no disease label anywhere in the training data; the finding is a
thresholded measurement of segmented fluid. Every result records the exact
threshold that produced it and whether that threshold was calibrated on
data or is still the uncalibrated placeholder.

WHY A RULE RATHER THAN A CLASSIFIER
-----------------------------------
A classifier emits "DME, p=0.94" and shows nothing; a clinician cannot check
it. This reports the finding *and* its evidence -- which compartments, how
much fluid, on which slices -- so the reader can verify the basis of the
call against the overlay. It also keeps the segmentation model as the single
object under study, rather than adding a second task to evaluate.

DME AND INTRARETINAL FLUID
--------------------------
Diabetic macular edema is characterised by fluid accumulation within the
retina, so IRF is the compartment this rule keys on by default. That makes
IRF volume the natural quantity to threshold -- but note the rule detects
*intraretinal fluid*, which is not exclusive to DME. Other conditions
produce IRF too. The output is therefore phrased as "consistent with DME",
never "DME", and the aetiology remains a clinical judgement.

CALIBRATION
-----------
The default thresholds are deliberately flagged ``calibrated=False``. They
are placeholders for wiring and testing, NOT clinical values. Derive real
ones with ``calibrate_thresholds`` on a labelled development set, then pass
them explicitly. A threshold should be an empirical result, not a design
assumption.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# Placeholder thresholds in cubic pixels. These exist so the pipeline runs
# end to end before calibration; they carry no clinical meaning, and any
# assessment using them marks itself uncalibrated.
PLACEHOLDER_NEGATIVE_MAX_PX = 50.0
PLACEHOLDER_POSITIVE_MIN_PX = 250.0

# A compartment appearing on a single slice is more likely speckle or a
# boundary artefact than a real collection, so a minimum slice count guards
# the positive call independently of total volume.
DEFAULT_MIN_SLICES = 2

DISCLAIMER = (
    "Research software. This is a thresholded measurement of segmented fluid, "
    "not a diagnosis, and not a diagnostic device."
)


@dataclass
class Thresholds:
    """The decision boundary, carried alongside every result it produces."""

    negative_max: float = PLACEHOLDER_NEGATIVE_MAX_PX
    positive_min: float = PLACEHOLDER_POSITIVE_MIN_PX
    min_slices: int = DEFAULT_MIN_SLICES
    units: str = "px3"
    calibrated: bool = False
    provenance: str = "placeholder -- not calibrated, no clinical meaning"

    def __post_init__(self):
        if self.negative_max > self.positive_min:
            raise ValueError(
                f"negative_max ({self.negative_max}) must not exceed positive_min "
                f"({self.positive_min}); the borderline band would be inverted."
            )


@dataclass
class Assessment:
    finding: str                      # negative | borderline | positive
    condition: str                    # e.g. DME
    primary_compartment: str          # e.g. IRF
    primary_volume: float
    units: str
    slices_involved: int
    rationale: str
    thresholds: Dict
    calibrated: bool
    supporting_compartments: Dict = field(default_factory=dict)
    disclaimer: str = DISCLAIMER

    def as_dict(self) -> Dict:
        return asdict(self)


def assess_volume(
    class_stats: Dict[str, Dict],
    condition: str = "DME",
    primary_compartment: str = "IRF",
    thresholds: Optional[Thresholds] = None,
    voxel_volume: Optional[float] = None,
    voxel_units: str = "mm3",
    statistic_field: str = "total_volume_px",
) -> Assessment:
    """Turn per-compartment segmentation statistics into a volume-level finding.

    Args:
        class_stats: the ``class_stats`` block produced by ``predict_volume``.
        condition: condition being screened for; affects wording only.
        primary_compartment: compartment the rule keys on (IRF for DME).
        thresholds: decision boundary; defaults to the uncalibrated placeholder.
        voxel_volume: physical volume of one voxel. When supplied, fluid is
            reported in physical units instead of cubic pixels -- px3 is not
            comparable across devices, since vendors differ in voxel spacing.
        voxel_units: unit label for ``voxel_volume``.
        statistic_field: which measured quantity the rule keys on. The
            default sums fluid over the volume. A rule calibrated on a
            different quantity -- the frozen H5 rule is calibrated on the
            peak single-B-scan area -- must be applied to that quantity and
            not to this one, so the caller names the field rather than the
            threshold being silently compared against whatever is to hand.

    Returns:
        An ``Assessment`` carrying the finding, its evidence, and the exact
        thresholds used to reach it.
    """
    thresholds = thresholds or Thresholds()

    primary = class_stats.get(primary_compartment)
    if primary is None:
        raise ValueError(
            f"Compartment {primary_compartment!r} is not in the segmentation output "
            f"(available: {sorted(class_stats)}). A model trained with a different "
            f"label scheme cannot be assessed for {condition}."
        )

    if statistic_field not in primary:
        raise ValueError(
            f"The rule keys on {statistic_field!r}, which this segmentation "
            f"does not report (available: {sorted(primary)}).")
    volume_px = float(primary.get(statistic_field, 0))
    slices_involved = int(primary.get("slice_count", 0))

    if voxel_volume is not None:
        volume = volume_px * voxel_volume
        units = voxel_units
    else:
        volume = volume_px
        # A summed volume is in cubic pixels; a per-slice area is in square
        # pixels. The measurement's units follow the statistic, not the
        # other way round, so a rule calibrated in px2 is not rejected by
        # the guard below for being what it is.
        units = "px2" if statistic_field.endswith("area_px") else "px3"

    if units != thresholds.units:
        raise ValueError(
            f"Threshold units ({thresholds.units}) do not match measurement units "
            f"({units}). Calibrate thresholds in the units you will measure in; "
            f"cubic pixels are not comparable across devices."
        )

    if volume <= thresholds.negative_max:
        finding = "negative"
        rationale = (
            f"{primary_compartment} volume {volume:.1f} {units} is at or below the "
            f"negative threshold ({thresholds.negative_max:.1f} {units})."
        )
    elif volume >= thresholds.positive_min and slices_involved >= thresholds.min_slices:
        finding = "positive"
        rationale = (
            f"{primary_compartment} volume {volume:.1f} {units} meets the positive "
            f"threshold ({thresholds.positive_min:.1f} {units}) across "
            f"{slices_involved} slices (minimum {thresholds.min_slices})."
        )
    elif volume >= thresholds.positive_min:
        # Volume qualifies, but the fluid sits on too few slices to be trusted.
        finding = "borderline"
        rationale = (
            f"{primary_compartment} volume {volume:.1f} {units} meets the positive "
            f"threshold but appears on only {slices_involved} slice(s), below the "
            f"minimum of {thresholds.min_slices}. Flagged for review."
        )
    else:
        finding = "borderline"
        rationale = (
            f"{primary_compartment} volume {volume:.1f} {units} falls between the "
            f"negative ({thresholds.negative_max:.1f}) and positive "
            f"({thresholds.positive_min:.1f}) thresholds. Flagged for review."
        )

    supporting = {
        name: {
            "volume_px": stats.get("total_volume_px", 0),
            "slice_count": stats.get("slice_count", 0),
        }
        for name, stats in class_stats.items()
        if name != primary_compartment
    }

    return Assessment(
        finding=finding,
        condition=condition,
        primary_compartment=primary_compartment,
        primary_volume=round(volume, 3),
        units=units,
        slices_involved=slices_involved,
        rationale=rationale,
        thresholds=asdict(thresholds),
        calibrated=thresholds.calibrated,
        supporting_compartments=supporting,
    )


def display_units(text: str) -> str:
    """Unit labels as a reader should see them, for display only.

    The stored label stays "px3". It is compared against the threshold's own
    units before a finding is produced, and `scripts/test_volumetry.py`
    asserts it, so the data value is a contract and not a presentation
    choice. This turns it into a superscript at the point of display, so a
    report cannot print the same number as "585.0 px3" in a sentence and
    "585 px³" in the table beside it.

    Shared rather than kept in the PDF writer because three renderers show
    this text -- this module, the browser view and the report -- and a
    cosmetic rule invented separately in each is how they drift apart.
    """
    return text.replace("px3", "px³").replace("mm3", "mm³")                .replace("px2", "px²").replace("mm2", "mm²")


def describe(assessment: Assessment) -> str:
    """One-line human-readable summary, worded to avoid stating a diagnosis.

    The condition is named in all three findings, not only the positive one.
    A reader who uploaded a scan to screen for DME should not have to know
    that IRF is the DME substrate in order to interpret a negative result.

    The wording still stops short of a diagnosis in both directions. "screen
    negative" says this measurement found no qualifying fluid; it does not say
    the eye is free of disease, because fluid below the threshold, or disease
    without intraretinal fluid, would read the same way. Likewise "consistent
    with" rather than "DME": IRF is not exclusive to DME, and aetiology
    remains a clinical judgement.

    Those sentences are reserved for a CALIBRATED threshold. While the
    threshold is still the placeholder, a second wording is used that makes no
    reference to screening at all -- see the body of the function. This is the
    supervisor's Gate 4 item 9: condition-linked phrasing in the interface must
    be tied to the frozen decision rule, or it is not available.

    Three places render this wording and must stay in step: here,
    `static/js/main.js`, and `utils/report_pdf.py`.
    """
    primary = assessment.primary_compartment
    condition = assessment.condition

    # Two wordings, chosen by whether the threshold is the frozen calibrated
    # rule or still the placeholder.
    #
    # Screening language -- "screen negative", "consistent with DME" -- only
    # means anything when the threshold behind it was calibrated and locked on
    # data. Attached to a placeholder it reads as a clinical conclusion drawn
    # from a number that was chosen arbitrarily, and the square-bracketed
    # caveat that used to follow it does not undo that: readers take the
    # sentence and drop the bracket. So before calibration the finding is
    # stated as what it actually is, a measurement against an arbitrary cut,
    # and the condition is named only to say it is NOT being inferred.
    if assessment.calibrated:
        wording = {
            "negative": f"No significant {primary} detected -- {condition} screen negative",
            "borderline": (f"Borderline {primary} -- {condition} screen inconclusive, "
                            f"review recommended"),
            "positive": f"{primary} present, consistent with {condition}",
        }
        return wording[assessment.finding]

    wording = {
        "negative": f"Segmented {primary} below the placeholder threshold",
        "borderline": f"Segmented {primary} within the placeholder borderline band",
        "positive": f"Segmented {primary} above the placeholder threshold",
    }
    return (f"{wording[assessment.finding]} -- measurement only, "
            f"no {condition} finding inferred  "
            f"[UNCALIBRATED THRESHOLD -- not a clinical result]")


def calibrate_thresholds(
    volumes: Sequence[float],
    labels: Sequence[int],
    units: str = "px3",
    rule: str = "youden",
    target_sensitivity: Optional[float] = None,
    sensitivity_rationale: str = "",
    min_slices: int = DEFAULT_MIN_SLICES,
    provenance: str = "",
) -> Tuple[Thresholds, Dict]:
    """Derive decision thresholds from a labelled development set.

    This is how the thresholds stop being assumptions and become results.
    Run it on development data only -- never on the test set -- and record
    the returned report alongside the protocol.

    Two operating points are chosen from the same measurements:

    * ``negative_max`` -- the largest fluid volume that still achieves
      ``target_sensitivity``. Below it, cases are called negative. Screening
      asymmetry drives this: missing fluid is worse than over-referring, so
      the rule-out boundary is set by sensitivity rather than by accuracy.
    * ``positive_min`` -- the smallest volume at which precision is maximised
      without dropping below that sensitivity. Between the two lies the
      borderline band, which is referred for human review rather than being
      forced into a binary call.

    THE 0.95 SENSITIVITY DEFAULT IS GONE, DELIBERATELY
    --------------------------------------------------
    This function used to default to ``target_sensitivity=0.95``. The protocol
    withdrew that target on the supervisor's instruction: it had been set
    without clinical rationale, prevalence or a confidence bound, so the
    sensitivity achieved is to be estimated and reported rather than asserted
    in advance. A default left in place would have reinstated it silently on
    the next call -- which is exactly what nearly happened.

    ``rule`` therefore selects the operating point explicitly:

    * ``"youden"`` (default) maximises Youden's J, sensitivity + specificity
      - 1. It is symmetric, so it cannot be accused of having been tuned
      toward either error, and it needs no clinical asymmetry to be declared.
      Approved for H5 by the supervisor on 17 October 2026.
    * ``"sensitivity"`` keeps the old screening-asymmetry behaviour, but
      ``target_sensitivity`` and ``sensitivity_rationale`` both become
      required: a target without a stated reason is the thing that was
      withdrawn.

    Args:
        volumes: measured fluid volume per case.
        labels: 1 if the case is positive for the condition, else 0.
        units: unit of ``volumes``; stored so a mismatch is caught later.
        rule: "youden" or "sensitivity"; see above.
        target_sensitivity: required by, and only valid with, the
            "sensitivity" rule.
        sensitivity_rationale: the clinical justification for that target.
            Required with it, because the absence of one is why the old
            default was withdrawn.
        min_slices: carried through to the resulting Thresholds.
        provenance: free text -- dataset, split, date, who ran it.

    Returns:
        ``(thresholds, report)``. The report holds the achieved sensitivity
        and specificity at each boundary plus the candidate sweep, so the
        choice can be audited rather than taken on trust.
    """
    if rule not in ("youden", "sensitivity"):
        raise ValueError(
            f"rule must be 'youden' or 'sensitivity', got {rule!r}."
        )
    if rule == "youden" and target_sensitivity is not None:
        raise ValueError(
            "target_sensitivity is meaningless under the Youden rule, which "
            "weights sensitivity and specificity equally. Pass "
            "rule='sensitivity' if a target is intended, with its rationale."
        )
    if rule == "sensitivity":
        if target_sensitivity is None:
            raise ValueError(
                "rule='sensitivity' requires target_sensitivity. There is no "
                "default: the previous default of 0.95 was withdrawn for "
                "having been set without clinical rationale, prevalence or a "
                "confidence bound."
            )
        if not sensitivity_rationale.strip():
            raise ValueError(
                "rule='sensitivity' requires sensitivity_rationale. A target "
                "without a stated reason is precisely what was withdrawn."
            )
    if len(volumes) != len(labels):
        raise ValueError(
            f"volumes and labels must be the same length, got {len(volumes)} and {len(labels)}"
        )
    if not volumes:
        raise ValueError("Cannot calibrate on an empty dataset.")

    positives = [v for v, y in zip(volumes, labels) if y == 1]
    negatives = [v for v, y in zip(volumes, labels) if y != 1]
    if not positives or not negatives:
        raise ValueError(
            f"Calibration needs both classes present; got {len(positives)} positive "
            f"and {len(negatives)} negative cases."
        )

    candidates = sorted(set(volumes))
    sweep = []
    for cut in candidates:
        # A case is called positive when its volume exceeds the cut.
        tp = sum(1 for v in positives if v > cut)
        fn = len(positives) - tp
        fp = sum(1 for v in negatives if v > cut)
        tn = len(negatives) - fp
        sensitivity = tp / (tp + fn) if (tp + fn) else 0.0
        specificity = tn / (tn + fp) if (tn + fp) else 0.0
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        sweep.append({
            "cut": cut,
            "sensitivity": round(sensitivity, 4),
            "specificity": round(specificity, 4),
            "precision": round(precision, 4),
        })

    for entry in sweep:
        entry["youden_j"] = round(entry["sensitivity"] + entry["specificity"] - 1, 4)

    if rule == "youden":
        # The cut maximising sensitivity + specificity - 1. Ties break towards
        # the LOWER cut, which is the more sensitive of two equally good
        # operating points -- stated here so the tie rule is not silently
        # decided by whatever order the candidates happen to arrive in.
        chosen = max(sweep, key=lambda s_: (s_["youden_j"], -s_["cut"]))
        negative_point = positive_point = chosen
        # A single cut, so there is no borderline band: every case is called
        # either way. The band exists for the screening rule, where the gap
        # between rule-out and rule-in is referred for human review.
        negative_max = positive_min = float(chosen["cut"])
    else:
        # Rule-out boundary: the highest cut that still holds the target.
        eligible = [s_ for s_ in sweep if s_["sensitivity"] >= target_sensitivity]
        if not eligible:
            best = max(sweep, key=lambda s_: s_["sensitivity"])
            raise ValueError(
                f"No threshold reaches the target sensitivity of "
                f"{target_sensitivity:.2f}; the best achievable is "
                f"{best['sensitivity']:.2f} at cut {best['cut']}. Lower the "
                f"target or improve the segmentation model."
            )
        negative_point = max(eligible, key=lambda s_: s_["cut"])
        # Rule-in boundary: among cuts holding the target, the one with the
        # best precision; ties break towards the lower cut so the borderline
        # band stays as narrow as the data supports.
        positive_point = max(eligible, key=lambda s_: (s_["precision"], -s_["cut"]))
        negative_max = float(negative_point["cut"])
        positive_min = float(max(positive_point["cut"], negative_max))

    thresholds = Thresholds(
        negative_max=negative_max,
        positive_min=positive_min,
        min_slices=min_slices,
        units=units,
        calibrated=True,
        provenance=provenance or "calibrated -- provenance not recorded",
    )

    report = {
        "n_cases": len(volumes),
        "n_positive": len(positives),
        "n_negative": len(negatives),
        "rule": rule,
        "target_sensitivity": target_sensitivity,
        "sensitivity_rationale": sensitivity_rationale or None,
        "youden_j_at_chosen_cut": negative_point.get("youden_j"),
        "negative_boundary": negative_point,
        "positive_boundary": positive_point,
        "borderline_band": [negative_max, positive_min],
        "units": units,
        "sweep": sweep,
    }
    return thresholds, report
