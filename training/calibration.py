"""Load the frozen H5 decision rule, and decide whether it may be applied.

WHY A SEPARATE MODULE, AND WHY IT USUALLY SAYS NO
-------------------------------------------------
A threshold calibrated in a study is not automatically a threshold a system
may use. Three things have to hold before the application is entitled to
drop its placeholder wording and name a condition, and each of them fails
differently:

    PROVENANCE   The rule was calibrated against one checkpoint's output.
                 Another checkpoint segments differently, so the cut does not
                 transfer to it. The locked record names the checkpoint by
                 hash; if the model serving the request is not that one, the
                 rule does not apply to it.

    STATISTIC    The rule was calibrated on the peak single-B-scan area, in
                 px2. The application's default finding keys on fluid summed
                 over slices, in px3. These are different quantities, and
                 pasting 1908 into a rule that measures the other one would
                 look authoritative and mean nothing.

    FITNESS      The rule has to be good enough to act on. This one is not:
                 read once on the held-out half it reaches a sensitivity of
                 0.44, missing fourteen of twenty-five affected eyes. A
                 system that prints "consistent with DME" on that rule claims
                 more than the study behind it supports.

So this module exists to load the real rule and, in the ordinary case, to
decline it with a stated reason -- which is a better answer than quietly
carrying on with a placeholder as though no rule had ever been calibrated.
The refusal is the feature. The machinery is here so that when a rule does
pass all three tests, nothing has to be rewritten to honour it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from training.assessment import Thresholds

# The sensitivity a rule must reach on data held back from its own selection
# before this application will name a condition from it. Declared here, as a
# number with a reason, rather than left to whoever wires up a checkpoint.
#
# 0.80 is the weakest operating point the thesis tabulates as worth
# considering at all: a screening rule that misses one affected eye in five.
# It is a floor, not a target, and it is deliberately above the 0.44 the
# frozen rule achieved, so that rule does not pass.
MIN_HELD_OUT_SENSITIVITY = 0.80

LOCKED_RECORD = Path("results/h5_threshold_locked.json")
HELD_OUT_RESULT = Path("results/h5_heldout_result.json")

# How the locked record's statistic maps onto something the application
# measures. The record states its statistic in words; this is the only place
# those words are turned into a field name, so a record describing a
# statistic the app does not compute is refused rather than guessed at.
STATISTIC_FIELDS = {
    "peak single-B-scan IRF area in px, native grid": ("max_area_px", "px2"),
}


@dataclass
class RuleDecision:
    """A calibrated rule, or the reason there is not one in force."""

    thresholds: Optional[Thresholds]
    statistic_field: Optional[str]
    applied: bool
    reason: str
    provenance: str = ""

    def as_dict(self) -> dict:
        return {
            "applied": self.applied,
            "reason": self.reason,
            "provenance": self.provenance,
            "statistic_field": self.statistic_field,
        }


def _declined(reason: str, provenance: str = "") -> RuleDecision:
    return RuleDecision(None, None, False, reason, provenance)


def resolve_rule(checkpoint_sha256: Optional[str],
                 compartment: str = "IRF",
                 locked_path: Path = LOCKED_RECORD,
                 result_path: Path = HELD_OUT_RESULT) -> RuleDecision:
    """Decide whether the frozen rule may be applied to this request.

    Returns a decision in every case. A refusal carries the reason, because
    "no calibrated rule is in force" and "a calibrated rule exists and this
    system will not act on it" are different statements and a reader of the
    report is entitled to know which one holds.
    """
    if not Path(locked_path).exists():
        return _declined("No calibrated rule has been locked for this "
                         "application; the placeholder thresholds are in force.")

    try:
        locked = json.loads(Path(locked_path).read_text(encoding="utf-8"))
    except ValueError as exc:
        return _declined(f"The locked rule could not be read ({exc}); the "
                         f"placeholder thresholds are in force.")

    provenance = locked.get("provenance", "")

    # -- provenance: calibrated for one checkpoint, valid for that one -----
    calibrated_for = (locked.get("model") or {}).get("checkpoint_sha256")
    if not calibrated_for:
        return _declined("The locked rule names no checkpoint, so it cannot be "
                         "shown to apply to the model serving this request.",
                         provenance)
    if not checkpoint_sha256:
        return _declined("This checkpoint records no hash, so it cannot be "
                         "matched against the model the rule was calibrated "
                         "for.", provenance)
    if checkpoint_sha256 != calibrated_for:
        return _declined(
            f"The calibrated rule belongs to checkpoint "
            f"{calibrated_for[:12]}; this request is served by "
            f"{checkpoint_sha256[:12]}. A cut calibrated on one model's output "
            f"does not transfer to another's.", provenance)

    # -- statistic: the rule must measure what the app measures ------------
    statistic = locked.get("statistic", "an unrecorded statistic")
    mapped = STATISTIC_FIELDS.get(statistic)
    if mapped is None:
        return _declined(
            f"The locked rule is calibrated on {statistic!r}, which this "
            f"application does not compute.", provenance)
    field, units = mapped

    # -- fitness: good enough on data held back from its own selection -----
    if not Path(result_path).exists():
        return _declined("The rule has never been read on held-out data, so "
                         "its performance outside its own calibration set is "
                         "unknown.", provenance)
    result = json.loads(Path(result_path).read_text(encoding="utf-8"))
    sensitivity = (result.get("metrics") or {}).get("sensitivity")
    if sensitivity is None:
        return _declined("The held-out result records no sensitivity.", provenance)
    if sensitivity < MIN_HELD_OUT_SENSITIVITY:
        n_missed = (result.get("confusion") or {}).get("fn")
        n_positive = result.get("n_positive")
        missed = (f", missing {n_missed} of {n_positive} affected eyes"
                  if n_missed is not None and n_positive else "")
        return _declined(
            f"A calibrated rule exists and is not applied. Read once on the "
            f"held-out half it reaches a sensitivity of {sensitivity:.2f}"
            f"{missed}, below the {MIN_HELD_OUT_SENSITIVITY:.2f} this "
            f"application requires before naming a condition. The finding "
            f"below is therefore reported as a measurement.", provenance)

    cut = float(locked["threshold_px2"])
    return RuleDecision(
        thresholds=Thresholds(
            negative_max=cut, positive_min=cut, min_slices=1, units=units,
            calibrated=True,
            provenance=provenance or "calibrated -- provenance not recorded"),
        statistic_field=field,
        applied=True,
        reason=(f"Calibrated rule in force: {locked.get('rule', 'unnamed')} at "
                f"{cut:.0f} {units}, held-out sensitivity {sensitivity:.2f}."),
        provenance=provenance,
    )
