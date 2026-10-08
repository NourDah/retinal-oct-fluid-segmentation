"""Stage 2 gate: unit tests for the metrics and the loss.

Run as a plain script -- no pytest dependency:

    python scripts/test_metrics.py

WHY THESE SPECIFIC CASES
------------------------
The metric is the thesis's primary endpoint, so a defect in it invalidates
every reported number while leaving training apparently healthy. The cases
below are the ones where a plausible implementation silently does the wrong
thing:

* An absent compartment must be SKIPPED, not scored 1.0. Scoring it as perfect
  inflates the macro average, and on Duke -- where only IRF occurs -- it would
  dominate the result. This was a real defect in the loss, found 22 Sep 2026:
  the Dice term reported 0.63 while IRF stood at 0.06.
* A compartment absent from the target but PREDICTED must be penalised, not
  skipped, or hallucination becomes free.
* Background must be excluded from the macro average. OCT volumes are >99%
  background, so including it keeps the score high for a model that never
  predicts fluid at all.
* An all-background slice is a genuine negative in Duke (32 of 110 annotated
  slices), so empty-mask behaviour has to be deliberate rather than incidental.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import torch  # noqa: E402

from training.losses import MulticlassDiceCELoss, compute_class_weights  # noqa: E402
from utils.metrics import (dice_coefficient, iou_score, logits_to_labels,  # noqa: E402
                            macro_dice, per_class_dice)

PASSED, FAILED = [], []


def check(name: str, got, want, tol: float = 1e-4) -> None:
    if isinstance(want, float) and isinstance(got, (int, float)) and got is not None:
        ok = abs(got - want) <= tol
    else:
        ok = got == want
    (PASSED if ok else FAILED).append(name)
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] {name}: got {got!r}, want {want!r}")


def square(shape, value, box):
    a = np.zeros(shape, dtype=np.int64)
    r0, r1, c0, c1 = box
    a[..., r0:r1, c0:c1] = value
    return a


def main() -> None:
    H = W = 16
    shape = (1, H, W)

    print("=" * 70)
    print(" per_class_dice -- presence handling")
    print("=" * 70)

    # Only IRF (class 1) present, predicted perfectly.
    truth = square(shape, 1, (4, 8, 4, 8))
    pred = square(shape, 1, (4, 8, 4, 8))
    d = per_class_dice(pred, truth, 4)
    check("perfect IRF -> 1.0", d[1], 1.0)
    check("SRF absent from both -> None (skipped, not 1.0)", d[2], None)
    check("PED absent from both -> None (skipped, not 1.0)", d[3], None)

    # Predicted but not present: must be penalised, not skipped.
    pred_hall = pred.copy()
    pred_hall[..., 12:15, 12:15] = 3
    d = per_class_dice(pred_hall, truth, 4)
    check("PED predicted but absent in truth -> scored ~0, not None",
          d[3] is not None and d[3] < 0.01, True)

    # Present in truth but not predicted.
    d = per_class_dice(np.zeros(shape, dtype=np.int64), truth, 4)
    check("IRF in truth, nothing predicted -> ~0", d[1] < 0.01, True)

    # No overlap at all.
    d = per_class_dice(square(shape, 1, (10, 14, 10, 14)), truth, 4)
    check("disjoint IRF -> 0.0", d[1], 0.0)

    # Half overlap: |A|=|B|=16, |A and B|=8  ->  2*8/32 = 0.5
    a = square(shape, 1, (4, 8, 4, 8))               # rows 4-7, cols 4-7
    b = square(shape, 1, (4, 8, 6, 10))              # rows 4-7, cols 6-9
    check("half-overlapping IRF -> 0.5", per_class_dice(b, a, 4)[1], 0.5)

    print()
    print("=" * 70)
    print(" macro_dice -- background exclusion and absent classes")
    print("=" * 70)

    # Perfect IRF, nothing else present: macro over foreground = IRF alone.
    check("macro = IRF alone when SRF/PED absent", macro_dice(pred, truth, 4), 1.0)

    # A model predicting pure background must not score well.
    empty = np.zeros(shape, dtype=np.int64)
    check("all-background prediction vs IRF truth -> ~0",
          macro_dice(empty, truth, 4) < 0.01, True)

    # A correct all-background slice must be SKIPPED, not scored. 1.0 would
    # inflate the endpoint (32 of Duke's 110 annotated slices are empty, worth
    # a free 0.291); 0.0 would penalise a correct answer. It is neither.
    check("all-background truth AND prediction -> None (skipped)",
          macro_dice(empty, empty, 4), None)

    # Two-class head: macro Dice IS IRF Dice, the Phase 1 primary endpoint.
    check("2-class: macro == IRF Dice", macro_dice(pred, truth, 2),
          per_class_dice(pred, truth, 2)[1])

    print()
    print("=" * 70)
    print(" dice_coefficient / iou_score -- binary path")
    print("=" * 70)
    ta = (truth == 1).astype(np.float32)
    check("binary dice, identical -> 1.0", dice_coefficient(ta, ta), 1.0)
    check("binary dice, disjoint -> ~0",
          dice_coefficient((square(shape, 1, (10, 14, 10, 14)) == 1).astype(np.float32), ta) < 0.01,
          True)
    check("binary iou, identical -> 1.0", iou_score(ta, ta), 1.0)
    # Half overlap: intersection 8, union 24 -> 1/3
    check("binary iou, half overlap -> 0.3333",
          iou_score((b == 1).astype(np.float32), (a == 1).astype(np.float32)), 0.3333, tol=1e-3)

    print()
    print("=" * 70)
    print(" logits_to_labels")
    print("=" * 70)
    logits = torch.full((1, 4, H, W), -5.0)
    logits[0, 2, 4:8, 4:8] = 5.0
    logits[0, 0] = 0.0
    labels = logits_to_labels(logits)
    check("multiclass argmax picks the hot channel", int(labels[0, 5, 5]), 2)
    check("multiclass argmax picks background elsewhere", int(labels[0, 0, 0]), 0)

    binary = torch.full((1, 1, H, W), -5.0)
    binary[0, 0, 4:8, 4:8] = 5.0
    lb = logits_to_labels(binary)
    check("binary threshold -> 1 inside", int(lb[0, 5, 5]), 1)
    check("binary threshold -> 0 outside", int(lb[0, 0, 0]), 0)

    print()
    print("=" * 70)
    print(" MulticlassDiceCELoss -- absent-class dilution (the 22 Sep defect)")
    print("=" * 70)
    loss = MulticlassDiceCELoss(num_classes=4)
    t = torch.zeros(1, H, W, dtype=torch.long)
    t[0, 4:8, 4:8] = 1                               # Duke-like: IRF only

    allbg = torch.full((1, 4, H, W), -5.0); allbg[0, 0] = 5.0
    term = loss._soft_dice(torch.softmax(allbg, 1), t).item()
    check("all-background prediction -> Dice term high (not diluted to ~0.63)",
          term > 0.85, True)

    perfect = torch.full((1, 4, H, W), -5.0)
    perfect[0, 0] = 5.0
    perfect[0, 0, 4:8, 4:8] = -5.0
    perfect[0, 1, 4:8, 4:8] = 5.0
    check("perfect IRF -> Dice term ~0", loss._soft_dice(torch.softmax(perfect, 1), t).item() < 0.05,
          True)

    hall = perfect.clone()
    hall[0, 0, 12:15, 12:15] = -5.0
    hall[0, 3, 12:15, 12:15] = 5.0
    check("hallucinated PED still penalised (> 0)",
          loss._soft_dice(torch.softmax(hall, 1), t).item() > 0.05, True)

    empty_t = torch.zeros(1, H, W, dtype=torch.long)
    val = loss._soft_dice(torch.softmax(allbg, 1), empty_t)
    check("no foreground anywhere -> 0.0 and finite",
          float(val) == 0.0 and bool(torch.isfinite(val)), True)

    print()
    print("=" * 70)
    print(" compute_class_weights")
    print("=" * 70)

    class Fixture(torch.utils.data.Dataset):
        """background 90%, class 1 at 9%, class 2 at 1%, class 3 absent."""

        def __len__(self):
            return 1

        def __getitem__(self, i):
            t = torch.zeros(10, 10, dtype=torch.long)
            t[0, :9] = 1
            t[1, 0] = 2
            return None, t

    w = compute_class_weights(Fixture(), 4)
    check("weights normalised to mean 1.0", float(w.mean()), 1.0, tol=1e-4)
    check("rarer class outweighs commoner (w2 > w1)", bool(w[2] > w[1]), True)
    check("background down-weighted below 1", bool(w[0] < 1.0), True)
    check("absent class gets finite weight, not inf", bool(torch.isfinite(w[3])), True)
    check("all weights positive", bool((w > 0).all()), True)

    print()
    print("=" * 70)
    print(f" {len(PASSED)} passed, {len(FAILED)} failed")
    print("=" * 70)
    if FAILED:
        for name in FAILED:
            print(f"  FAILED: {name}")
        raise SystemExit(1)
    print("  Metrics gate PASSED.")


if __name__ == "__main__":
    main()
