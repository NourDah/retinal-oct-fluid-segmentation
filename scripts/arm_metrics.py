"""Classification metrics for the three arms, from the saved held-out predictions.

WHY THIS CAN BE RUN AT ALL
--------------------------
The frozen design names one primary endpoint -- pooled per-patient intraretinal
fluid Dice -- and forbids adding or changing an endpoint after results are
visible. This script does not do that. It computes further *descriptive*
measures from predictions that were saved for exactly this purpose: the design
required that the held-out predictions, their targets and their identifiers be
kept for every fit "so that any present or future metric can be recomputed
without retraining". Recomputing is the provision being used; the primary
endpoint is untouched, and nothing here re-ranks the arms or revises a
conclusion.

Two of these numbers are not new information, and the script says so rather
than letting a reader think otherwise.

    F1 on the fluid class IS the Dice coefficient.
        Dice = 2|A n B| / (|A| + |B|) and F1 = 2PR/(P+R) are the same
        quantity written twice. Reporting both as though they corroborated
        each other would be reporting one measurement as two.

    Micro-averaged F-beta IS pixel accuracy, for every beta.
        With one label per pixel, a false positive for one class is a false
        negative for another, so summing over classes gives
        micro-precision = micro-recall = accuracy, and the harmonic mean of
        two equal numbers is that number. Micro-F2 and micro-F1 therefore
        carry no information beyond accuracy, whatever weight beta puts on
        recall.

    And pixel accuracy is close to useless on this data, which is over 99%
        background: predicting background everywhere scores about 0.992. It
        is reported because it was asked for, with that caveat attached.

WHAT IS INFORMATIVE
-------------------
Precision and recall on the fluid class, and the macro averages, which give
the rare class equal weight with the background. F2 weights recall four times
precision, which is the right asymmetry for a screening-flavoured task --
missing fluid usually costs more than over-calling it.

AGGREGATION
-----------
Exactly the aggregation the primary endpoint uses, so that these sit beside
Table 4-3 rather than beneath a different convention: the confusion matrix is
pooled over each patient's annotated slices, one value per patient per seed,
the three seeds averaged, and the ten patients averaged last. Per-patient
values are kept in the output, because a mean over ten patients whose lesion
burden spans twenty-fold conceals more than it conveys.

Usage:
    python scripts/arm_metrics.py
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

PRED_DIR = Path("results/predictions")
OUT_JSON = Path("results/arm_metrics.json")
OUT_CSV = Path("results/arm_metrics.csv")

ARMS = ("2D:resnet18", "2.5D:resnet18", "2D:resnet50")
CLASS_NAMES = {0: "background", 1: "IRF"}


def confusion(pred: np.ndarray, target: np.ndarray, num_classes: int) -> dict:
    """Per-class TP/FP/FN/TN, pooled over everything passed in."""
    out = {}
    for c in range(num_classes):
        p, t = pred == c, target == c
        tp = int(np.logical_and(p, t).sum())
        fp = int(np.logical_and(p, ~t).sum())
        fn = int(np.logical_and(~p, t).sum())
        out[c] = {"tp": tp, "fp": fp, "fn": fn,
                  "tn": int(pred.size - tp - fp - fn)}
    return out


def f_beta(precision: float | None, recall: float | None,
           beta: float) -> float | None:
    """F-beta, with the project's own rule for when a score exists at all.

    `utils.metrics.per_class_dice` treats a class as unscorable only when it
    is absent from BOTH the prediction and the target; a class that was
    predicted where there was none, or missed where there was some, scores
    zero rather than nothing. F must follow the same rule, and the reason is
    concrete: on one fold the 2.5D arm predicted no fluid at all for Subject
    09, so precision and recall were both 0/0. Returning None there dropped
    that seed from the average, which silently reported the patient on two
    seeds instead of three and lifted the arm's mean from 0.5802 to 0.5864 --
    a defect that looks exactly like a better model.
    """
    if precision is None or recall is None:
        return None
    b2 = beta * beta
    denominator = b2 * precision + recall
    return 0.0 if denominator == 0 else (1 + b2) * precision * recall / denominator


def metrics_from(conf: dict, total_pixels: int) -> dict:
    """Every measure this script reports, from one pooled confusion matrix."""
    per_class = {}
    for c, m in conf.items():
        tp, fp, fn = m["tp"], m["fp"], m["fn"]
        # Absent from both prediction and target: genuinely unscorable, and
        # the caller drops it. Present in either: scored, and zero is a
        # legitimate score. See `f_beta` for why the distinction matters.
        absent = (tp + fp + fn) == 0
        precision = None if absent else (tp / (tp + fp) if (tp + fp) else 0.0)
        recall = None if absent else (tp / (tp + fn) if (tp + fn) else 0.0)
        per_class[CLASS_NAMES[c]] = {
            "precision": precision,
            "recall": recall,
            "f1": f_beta(precision, recall, 1.0),
            "f2": f_beta(precision, recall, 2.0),
            "support": tp + fn,
        }

    # Accuracy: correctly labelled pixels over all pixels. On data that is
    # over 99% background this is dominated by the background class.
    correct = sum(m["tp"] for m in conf.values())
    accuracy = correct / total_pixels if total_pixels else None

    def macro(key):
        values = [v[key] for v in per_class.values() if v[key] is not None]
        return sum(values) / len(values) if values else None

    # Micro: pool the counts across classes before dividing. With one label
    # per pixel this reduces to accuracy -- computed rather than asserted, so
    # the identity is visible in the output.
    tp_all = sum(m["tp"] for m in conf.values())
    fp_all = sum(m["fp"] for m in conf.values())
    fn_all = sum(m["fn"] for m in conf.values())
    micro_p = tp_all / (tp_all + fp_all) if (tp_all + fp_all) else None
    micro_r = tp_all / (tp_all + fn_all) if (tp_all + fn_all) else None

    return {
        "accuracy": accuracy,
        "per_class": per_class,
        "macro": {"precision": macro("precision"), "recall": macro("recall"),
                  "f1": macro("f1"), "f2": macro("f2")},
        "micro": {"precision": micro_p, "recall": micro_r,
                  "f1": f_beta(micro_p, micro_r, 1.0),
                  "f2": f_beta(micro_p, micro_r, 2.0)},
    }


def mean_of(values: list) -> float | None:
    kept = [v for v in values if v is not None]
    return sum(kept) / len(kept) if kept else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pred-dir", type=Path, default=PRED_DIR)
    args = ap.parse_args()

    files = sorted(args.pred_dir.glob("*.npz"))
    if not files:
        raise SystemExit(f"no predictions in {args.pred_dir}")

    # (arm, patient, seed) -> metrics from that patient's pooled confusion
    per_fit: dict = {}
    for path in files:
        z = np.load(path, allow_pickle=True)
        arm = f"{str(z['compute_mode'])}:{str(z['encoder_name'])}"
        seed = int(path.stem.split("_s")[1].split("_")[0])
        patient = str(z["volume_id"][0])
        if len(set(z["volume_id"].tolist())) != 1:
            raise SystemExit(f"{path.name} holds more than one patient")
        pred, target = z["pred"], z["target"]
        conf = confusion(pred, target, int(z["num_classes"]))
        per_fit[(arm, patient, seed)] = metrics_from(conf, pred.size)

    patients = sorted({p for _, p, _ in per_fit})
    seeds = sorted({s for _, _, s in per_fit})
    print(f"{len(files)} fits | {len(patients)} patients | seeds {seeds}\n")

    report: dict = {
        "source": str(args.pred_dir),
        "note": ("Descriptive measures recomputed from the saved held-out "
                 "predictions. The primary endpoint is unchanged. F1 on the "
                 "IRF class is the same quantity as IRF Dice; micro-averaged "
                 "F-beta equals pixel accuracy for every beta."),
        "aggregation": ("confusion pooled over each patient's annotated "
                        "slices, averaged over three seeds, then over ten "
                        "patients"),
        "arms": {},
    }

    rows = []
    for arm in ARMS:
        by_patient = {}
        for patient in patients:
            fits = [per_fit[(arm, patient, s)] for s in seeds
                    if (arm, patient, s) in per_fit]
            by_patient[patient] = {
                "accuracy": mean_of([f["accuracy"] for f in fits]),
                "irf_precision": mean_of([f["per_class"]["IRF"]["precision"] for f in fits]),
                "irf_recall": mean_of([f["per_class"]["IRF"]["recall"] for f in fits]),
                "irf_f1": mean_of([f["per_class"]["IRF"]["f1"] for f in fits]),
                "irf_f2": mean_of([f["per_class"]["IRF"]["f2"] for f in fits]),
                "macro_precision": mean_of([f["macro"]["precision"] for f in fits]),
                "macro_recall": mean_of([f["macro"]["recall"] for f in fits]),
                "macro_f1": mean_of([f["macro"]["f1"] for f in fits]),
                "macro_f2": mean_of([f["macro"]["f2"] for f in fits]),
                "micro_f1": mean_of([f["micro"]["f1"] for f in fits]),
                "micro_f2": mean_of([f["micro"]["f2"] for f in fits]),
            }
            rows.append({"arm": arm, "patient": patient, **by_patient[patient]})

        summary = {k: mean_of([v[k] for v in by_patient.values()])
                   for k in next(iter(by_patient.values()))}
        report["arms"][arm] = {"per_patient": by_patient, "mean": summary}

        print(f"  {arm}")
        print(f"    accuracy          {summary['accuracy']:.4f}")
        print(f"    IRF precision     {summary['irf_precision']:.4f}")
        print(f"    IRF recall        {summary['irf_recall']:.4f}")
        print(f"    IRF F1 (= Dice)   {summary['irf_f1']:.4f}")
        print(f"    IRF F2            {summary['irf_f2']:.4f}")
        print(f"    macro F1          {summary['macro_f1']:.4f}")
        print(f"    macro F2          {summary['macro_f2']:.4f}")
        print(f"    micro F1 / F2     {summary['micro_f1']:.4f} / "
              f"{summary['micro_f2']:.4f}")
        print()

    OUT_JSON.write_text(json.dumps(report, indent=1), encoding="utf-8")
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {OUT_JSON} and {OUT_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
